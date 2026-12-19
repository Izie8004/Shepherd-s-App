"""Readers and normalization helpers for importing member records."""

import re
import zipfile
from datetime import date, datetime, timedelta
from xml.etree import ElementTree


_MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
_EXCEL_EPOCH = date(1899, 12, 30)

_FIELD_ALIASES = {
    "full_name": {"name", "member", "membername", "fullname", "personname"},
    "first_name": {"firstname", "givenname"},
    "last_name": {"lastname", "surname", "familyname"},
    "phone": {"phone", "phonenumber", "mobile", "mobilenumber", "telephone", "tel"},
    "email": {"email", "emailaddress", "mail"},
    "address": {"address", "homeaddress", "residentialaddress"},
    "status": {"status", "membershipstatus", "memberstatus", "type", "membertype"},
    "joined_date": {"joined", "joineddate", "datejoined", "membershipdate", "membersince"},
    "birthday": {"birthday", "birthdate", "dateofbirth", "dob"},
    "notes": {"notes", "note", "comments", "comment", "remarks"},
}


def _column_index(reference):
    letters = re.match(r"[A-Za-z]+", reference or "")
    if not letters:
        return None
    result = 0
    for letter in letters.group(0).upper():
        result = result * 26 + ord(letter) - ord("A") + 1
    return result - 1


def _cell_value(cell, shared_strings):
    cell_type = cell.get("t")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.iter("{%s}t" % _MAIN_NS))
    value = cell.find("{%s}v" % _MAIN_NS)
    if value is None or value.text is None:
        return ""
    if cell_type == "s":
        return shared_strings[int(value.text)]
    if cell_type == "b":
        return value.text == "1"
    return value.text


def read_xlsx(path):
    """Read the first worksheet of an .xlsx file without extracting archive paths."""
    with zipfile.ZipFile(path) as workbook:
        names = set(workbook.namelist())
        if "xl/workbook.xml" not in names:
            raise ValueError("This file is not a valid Excel workbook.")

        shared_strings = []
        if "xl/sharedStrings.xml" in names:
            root = ElementTree.fromstring(workbook.read("xl/sharedStrings.xml"))
            for item in root.findall("{%s}si" % _MAIN_NS):
                shared_strings.append("".join(
                    node.text or "" for node in item.iter("{%s}t" % _MAIN_NS)
                ))

        workbook_root = ElementTree.fromstring(workbook.read("xl/workbook.xml"))
        first_sheet = workbook_root.find(".//{%s}sheet" % _MAIN_NS)
        if first_sheet is None:
            raise ValueError("The Excel workbook does not contain a worksheet.")
        relationship_id = first_sheet.get("{%s}id" % _REL_NS)

        relationship_root = ElementTree.fromstring(workbook.read("xl/_rels/workbook.xml.rels"))
        target = None
        for relation in relationship_root.findall("{%s}Relationship" % _PKG_REL_NS):
            if relation.get("Id") == relationship_id:
                target = relation.get("Target")
                break
        if not target:
            raise ValueError("The first worksheet could not be found.")
        if target.startswith("/"):
            sheet_path = target.lstrip("/")
        else:
            sheet_path = "xl/" + target
        sheet_path = sheet_path.replace("\\", "/")
        if sheet_path not in names or not sheet_path.startswith("xl/"):
            raise ValueError("The first worksheet could not be found.")

        sheet_root = ElementTree.fromstring(workbook.read(sheet_path))
        rows = []
        for row in sheet_root.iter("{%s}row" % _MAIN_NS):
            values = {}
            for cell in row.findall("{%s}c" % _MAIN_NS):
                index = _column_index(cell.get("r"))
                if index is not None:
                    values[index] = _cell_value(cell, shared_strings)
            if values:
                rows.append(values)

    if not rows:
        return [], []
    width = max(max(row) for row in rows) + 1
    headers = [str(value or "").strip() for value in (rows[0].get(i, "") for i in range(width))]
    records = [
        [row.get(i, "") for i in range(width)]
        for row in rows[1:]
        if any(str(value or "").strip() for value in row.values())
    ]
    return headers, records


def open_access_database(path):
    try:
        from access_parser import AccessParser
    except ImportError as exc:
        raise RuntimeError("Access database import needs the access-parser package installed.") from exc
    return AccessParser(path)


def read_access_table(database, table_name):
    table = database.parse_table(table_name)
    headers = list(table.keys())
    row_count = max((len(values) for values in table.values()), default=0)
    records = [
        [table[header][index] if index < len(table[header]) else "" for header in headers]
        for index in range(row_count)
    ]
    return headers, records


def _header_key(header):
    return re.sub(r"[^a-z0-9]", "", str(header or "").casefold())


def normalize_import_rows(headers, records):
    """Map recognized source columns to member fields and report invalid rows."""
    column_map = {}
    for index, header in enumerate(headers):
        key = _header_key(header)
        for field, aliases in _FIELD_ALIASES.items():
            if key in aliases and field not in column_map:
                column_map[field] = index
                break

    if "full_name" not in column_map and not (
        "first_name" in column_map and "last_name" in column_map
    ):
        raise ValueError("No name column was found. Use a Full Name column, or First Name and Last Name columns.")

    imported = []
    invalid = 0
    for record in records:
        def value(field):
            index = column_map.get(field)
            return record[index] if index is not None and index < len(record) else ""

        if "full_name" in column_map:
            full_name = value("full_name")
        else:
            full_name = "%s %s" % (value("first_name") or "", value("last_name") or "")
        full_name = " ".join(str(full_name or "").split())
        if not full_name:
            invalid += 1
            continue

        email = str(value("email") or "").strip()
        if email:
            local, separator, domain = email.partition("@")
            if not separator or not local or "." not in domain or domain.startswith(".") or domain.endswith("."):
                invalid += 1
                continue

        status_text = str(value("status") or "Member").strip().casefold()
        status = {
            "new convert": "New Convert",
            "new member": "New Convert",
            "convert": "New Convert",
            "visitor": "Visitor",
            "guest": "Visitor",
            "member": "Member",
        }.get(status_text, "Member")
        imported.append({
            "full_name": full_name,
            "phone": str(value("phone") or "").strip(),
            "email": email,
            "address": str(value("address") or "").strip(),
            "status": status,
            "joined_date": _date_value(value("joined_date")),
            "birthday": _date_value(value("birthday")),
            "notes": str(value("notes") or "").strip(),
        })
    return imported, invalid


def _date_value(value):
    if not value:
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    text = str(value).strip()
    if not text:
        return ""
    try:
        return date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        pass
    try:
        serial = float(text)
        return (_EXCEL_EPOCH + timedelta(days=int(serial))).isoformat()
    except (ValueError, OverflowError):
        pass
    for date_format in ("%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(text, date_format).date().isoformat()
        except ValueError:
            continue
    return ""
