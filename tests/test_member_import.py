import os
import tempfile
import unittest
import zipfile

from shepherd.database import Database
from shepherd.member_import import normalize_import_rows, read_xlsx


class MemberImportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_reads_first_xlsx_sheet_and_normalizes_member_fields(self):
        path = os.path.join(self.temp_dir.name, "members.xlsx")
        workbook_xml = (
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Members" sheetId="1" r:id="rId1"/></sheets></workbook>'
        )
        relationships_xml = (
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Target="worksheets/sheet1.xml" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet"/>'
            '</Relationships>'
        )
        shared_strings_xml = (
            '<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<si><t>Full Name</t></si><si><t>Phone</t></si><si><t>Email</t></si>'
            '<si><t>Joined Date</t></si><si><t>Status</t></si><si><t>Ada Member</t></si>'
            '<si><t>555-0100</t></si><si><t>ada@example.org</t></si><si><t>New Convert</t></si>'
            '</sst>'
        )
        sheet_xml = (
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
            '<c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c><c r="E1" t="s"><v>4</v></c></row>'
            '<row r="2"><c r="A2" t="s"><v>5</v></c><c r="B2" t="s"><v>6</v></c>'
            '<c r="C2" t="s"><v>7</v></c><c r="D2"><v>45292</v></c><c r="E2" t="s"><v>8</v></c></row>'
            '<row r="3"><c r="A3" t="inlineStr"><is><t>   </t></is></c><c r="B3" t="s"><v>6</v></c></row>'
            '</sheetData></worksheet>'
        )
        with zipfile.ZipFile(path, "w") as workbook:
            workbook.writestr("xl/workbook.xml", workbook_xml)
            workbook.writestr("xl/_rels/workbook.xml.rels", relationships_xml)
            workbook.writestr("xl/sharedStrings.xml", shared_strings_xml)
            workbook.writestr("xl/worksheets/sheet1.xml", sheet_xml)

        headers, rows = read_xlsx(path)
        members, invalid = normalize_import_rows(headers, rows)

        self.assertEqual(len(members), 1)
        self.assertEqual(members[0]["full_name"], "Ada Member")
        self.assertEqual(members[0]["status"], "New Convert")
        self.assertEqual(members[0]["joined_date"], "2024-01-01")
        self.assertEqual(invalid, 1)

    def test_database_skips_duplicate_email_and_matching_name_phone(self):
        path = os.path.join(self.temp_dir.name, "members.db")
        database = Database(path)
        try:
            database.create_member({
                "full_name": "Ada Member",
                "email": "ada@example.org",
                "phone": "555-0100",
            })
            added, duplicates = database.import_members([
                {"full_name": "Other Person", "email": "ADA@example.org"},
                {"full_name": "Ada Member", "phone": "(555) 0100"},
                {"full_name": "New Person", "phone": "555-0199"},
            ])

            self.assertEqual((added, duplicates), (1, 2))
            members, counts = database.list_members()
            self.assertEqual(counts["all"], 2)
            self.assertTrue(any(member["full_name"] == "New Person" for member in members))
        finally:
            database.close()

    def test_rejects_missing_name_column_and_invalid_email_rows(self):
        with self.assertRaisesRegex(ValueError, "No name column"):
            normalize_import_rows(["Email"], [["ada@example.org"]])

        members, invalid = normalize_import_rows(
            ["First Name", "Last Name"],
            [["Ada", "Member"]],
        )
        self.assertEqual(members[0]["full_name"], "Ada Member")
        self.assertEqual(invalid, 0)

        members, invalid = normalize_import_rows(
            ["First Name", "Last Name", "Email"],
            [["Ada", "Member", "not-an-email"], ["", "", ""]],
        )
        self.assertEqual(members, [])
        self.assertEqual(invalid, 2)


if __name__ == "__main__":
    unittest.main()
