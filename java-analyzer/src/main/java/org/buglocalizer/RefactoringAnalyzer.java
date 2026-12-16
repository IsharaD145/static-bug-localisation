package org.buglocalizer;

import com.fasterxml.jackson.databind.ObjectMapper;
import gr.uom.java.xmi.diff.CodeRange;
import org.eclipse.jgit.api.Git;
import org.eclipse.jgit.lib.Repository;
import org.refactoringminer.api.GitHistoryRefactoringMiner;
import org.refactoringminer.api.Refactoring;
import org.refactoringminer.api.RefactoringHandler;
import org.refactoringminer.rm1.GitHistoryRefactoringMinerImpl;

import java.io.File;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class RefactoringAnalyzer {
    public static void main(String[] args) throws Exception {
        String repoPath = args[0];
        String bic = args[1];

        List<Map<String, Object>> results = new ArrayList<>();
        try(Git git = Git.open(new File(repoPath))){
            Repository repo = git.getRepository();

            GitHistoryRefactoringMiner refMiner = new GitHistoryRefactoringMinerImpl();

            refMiner.detectAtCommit(repo, bic, new RefactoringHandler() {
                @Override
                public void handle(String commitId, List<Refactoring> refactorings) {

                    for(Refactoring ref : refactorings) {
                        Map<String, Object> mapping = new LinkedHashMap<>();
                        mapping.put("type", ref.getRefactoringType().toString());
                        mapping.put("description", ref.toString());

                        List<String> paths = new ArrayList<>();

                        for(CodeRange range : ref.leftSide()){
                            paths.add(range.getFilePath());
                        }
                        for(CodeRange range: ref.rightSide()){
                            if(!paths.contains(range.getFilePath())){
                                paths.add(range.getFilePath());
                            }
                        }
                        mapping.put("files",paths);
                        results.add(mapping);
                    }
                }
            });
        }
        ObjectMapper mapper = new ObjectMapper();
        System.out.println("REFACTORING_JSON:"+mapper.writeValueAsString(results));
    }
}
