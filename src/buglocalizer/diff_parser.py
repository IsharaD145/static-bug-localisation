from unidiff import PatchSet 
from constants import FileStatus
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

        if file.is_added_file:
            file_status = FileStatus.ADDED
        elif file.is_removed_file:
            file_status = FileStatus.DELETED
        else:
            file_status = FileStatus.MODIFIED

        for section in file:
            for line in section:
                if line.is_added:
                    changes.append({
                        "file": file.path,
                        "file_status":file_status,
                        "type": "added",
                        "line_number": line.target_line_no,
                        "code": line.value.strip()
                    })

                elif line.is_removed:
                    changes.append({
                        "file":file.path,
                        "file_status":file_status,
                        "type":"removed",
                        "line_number":line.source_line_no,
                        "code":line.value.strip()
                    })

    logging.info("Extracted the change info using unidiff")

    return changes

# [
#     {
#         "file": "src/main/java/DiscountService.java",
#         "file_status": FileStatus.MODIFIED,
#         "type": "removed",
#         "line_number": 10,
#         "code": "int discount = 10;"
#     },
#     {
#         "file": "src/main/java/DiscountService.java",
#         "file_status": FileStatus.MODIFIED,
#         "type": "added",
#         "line_number": 10,
#         "code": "int discount = 20;"
#     },
#     {
#         "file": "src/main/java/PriceCalculator.java",
#         "file_status": FileStatus.MODIFIED,
#         "type": "added",
#         "line_number": 6,
#         "code": "int tax = 20;"
#     }
# ]