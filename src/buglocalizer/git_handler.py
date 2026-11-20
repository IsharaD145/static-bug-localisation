import os
import subprocess
import logging

#cloning the repo
def clone_repo(repo_url):
    folder = "repo"

    #check if the folder exists, and make the folder
    if not os.path.exists(folder):
        os.mkdir(folder)
    logging.info("Repository storage folder created")

    #run the cloning command
    subprocess.run(["git", "clone", repo_url], cwd=folder, check=True)
    logging.info("Repository clones successfully")