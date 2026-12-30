import subprocess
import json

def get_refactorings(java_path, repo_path, bic):
    miner_results = subprocess.run(
        ["java","-cp", java_path, "org.buglocalizer.RefactoringAnalyzer", repo_path, bic],
        capture_output=True,
        text=True,
        check=True
    )

    # extracting the refactorings added by java
    refactors = []
    print(miner_results)
    for line in miner_results.stdout.splitlines():
        if line.startswith("REFACTORING_JSON"):
            json_text = line.removeprefix("REFACTORING_JSON:")
            refactors = json.loads(json_text)
            break

    # extracting only usable once 
    usable_refactors = []
    for refactor in refactors:
        is_test = False

        for path in refactor["files"]:
            folder = path.lower().split("/")

            if "test" in folder or "tests" in folder:
                is_test = True
                break

        if not is_test:
            usable_refactors.append(refactor)
    return usable_refactors

