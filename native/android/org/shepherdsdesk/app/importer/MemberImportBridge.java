package org.shepherdsdesk.app.importer;

import android.database.Cursor;
import android.net.Uri;
import android.provider.OpenableColumns;

import org.kivy.android.PythonActivity;

import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Locale;

public final class MemberImportBridge {
    private MemberImportBridge() {
    }

    public static String copyUriToCache(Uri uri) throws IOException {
        PythonActivity activity = PythonActivity.mActivity;
        if (activity == null || uri == null) {
            throw new IOException("No file was selected.");
        }

        String displayName = displayName(activity, uri);
        String lowerName = displayName.toLowerCase(Locale.ROOT);
        String extension;
        if (lowerName.endsWith(".xlsx")) {
            extension = ".xlsx";
        } else if (lowerName.endsWith(".xlsm")) {
            extension = ".xlsm";
        } else if (lowerName.endsWith(".accdb")) {
            extension = ".accdb";
        } else {
            throw new IOException("Choose an .xlsx Excel workbook or an .accdb Access database.");
        }

        File cachedFile = File.createTempFile("shepherd_import_", extension, activity.getCacheDir());
        try (InputStream input = activity.getContentResolver().openInputStream(uri);
             FileOutputStream output = new FileOutputStream(cachedFile)) {
            if (input == null) {
                throw new IOException("The selected file could not be opened.");
            }
            byte[] buffer = new byte[8192];
            int count;
            while ((count = input.read(buffer)) != -1) {
                output.write(buffer, 0, count);
            }
        } catch (IOException exception) {
            cachedFile.delete();
            throw exception;
        }
        return cachedFile.getAbsolutePath();
    }

    private static String displayName(PythonActivity activity, Uri uri) throws IOException {
        try (Cursor cursor = activity.getContentResolver().query(uri, null, null, null, null)) {
            if (cursor != null && cursor.moveToFirst()) {
                int index = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME);
                if (index >= 0) {
                    return cursor.getString(index);
                }
            }
        }
        throw new IOException("The selected file name could not be read.");
    }
}
