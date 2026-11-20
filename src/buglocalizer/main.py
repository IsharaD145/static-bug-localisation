from git_handler import clone_repo
import json 
import logging


def main():
    #reading the input file which has the repo link, BIC and BFC
    input_file = open("input.json", "r")
    data = json.load(input_file)
    input_file.close()

    url = data["repo_url"]
    bic = data["bic"]
    bfc = data["bfc"]
    logging.info("Input data loaded successfully")
    repo_path = clone_repo(url)
  

logging.basicConfig(
    level=logging.INFO, 
    format="%(levelname)s: %(message)s"
)

main()