from unidiff import PatchSet 
import logging

#using unidiff and parsing the diff 
def parse_diff(diff):
    patch = PatchSet(diff.splitlines(keepends=True))
    changes = []

    for file in patch:

        if not file.path.endswith(".java"):
            continue

        folder_path = file.path.lower().split("/")
        if "test" in folder_path or "tests" in folder_path:
            logging.info("diff_parser skipping test file: %s", file.path)
            continue

        for section in file:
            for line in section:
                if line.is_added:
                    changes.append({
                        "file": file.path,
                        "type": "added",
                        "line_number": line.target_line_no,
                        "code": line.value.strip()
                    })

                elif line.is_removed:
                    changes.append({
                        "file":file.path,
                        "type":"removed",
                        "line_number":line.source_line_no,
                        "code":line.value.strip()
                    })

    logging.info("Extracted the change info using unidiff")

    return changes


