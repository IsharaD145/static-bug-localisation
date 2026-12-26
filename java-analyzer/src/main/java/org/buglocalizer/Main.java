package org.buglocalizer;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.CompilationUnit;
import com.github.javaparser.ast.body.ClassOrInterfaceDeclaration;
import com.github.javaparser.ast.body.MethodDeclaration;
import com.github.javaparser.ast.comments.Comment;

import javax.crypto.spec.PSource;
import java.io.IOException;
import java.util.*;

public class Main {
    public static void main(String[] args) throws IOException {
        // https://javadoc.io/static/com.github.javaparser/javaparser-core/3.28.2/com/github/javaparser/StaticJavaParser.html?utm_source=chatgpt.com
        ObjectMapper mapper = new ObjectMapper();

        JsonNode input = mapper.readTree(System.in);
        JsonNode files = input.get("files");

        List<Map<String,Object>> result = new ArrayList<>();
        List<Map<String,Object>> classMappings = new ArrayList<>();
        List<Map<String, String>> cleanedFiles = new ArrayList<>();

        for (JsonNode file : files){
            String sorceCode = file.get("source").asText();

            CompilationUnit ast = StaticJavaParser.parse(sorceCode);
            List<MethodDeclaration> methods = ast.findAll(MethodDeclaration.class);
            List<ClassOrInterfaceDeclaration> classes = ast.findAll(ClassOrInterfaceDeclaration.class);

//            Get all the lines of the file, then check the range of the comment and replace the comment with blank spaces
            String[] cleanLines = sorceCode.split("\\R",-1);
            for(Comment comment: ast.getAllComments()){
                var range = comment.getRange().get();
                System.err.println(range); //(line 3,col 1)-(line 3,col 65)
                for(int line = range.begin.line; line<=range.end.line; line++){
                    String text = cleanLines[line-1];
                    int start = line == range.begin.line ? range.begin.column-1:0;
                    int end = line == range.end.line ? range.end.column : text.length();
                    cleanLines[line-1] = (text.substring(0,start) + " ".repeat(end-start) + text.substring(end)).stripTrailing();
                }
            }
            Map<String, String> cleanedFile = new LinkedHashMap<>();
            cleanedFile.put("file", file.get("file").asText());
            cleanedFile.put("version", file.get("version").asText());
            cleanedFile.put("source",String.join("\n",cleanLines));

            cleanedFiles.add(cleanedFile);

            for(JsonNode line: file.get("lines")){
               int changedLine = line.intValue();
               if(cleanLines[changedLine-1].isBlank()){
                   continue;
               }
               //identifying the methods
               for (MethodDeclaration method : methods){
                   int startLine = method.getBegin().get().line;
                   int endLine = method.getEnd().get().line;

                   if (changedLine >= startLine && changedLine <= endLine) {
                       Map<String, Object> mapping = new LinkedHashMap<>();
                       mapping.put("file", file.get("file").asText());
                       mapping.put("version", file.get("version").asText());
                       mapping.put("line", changedLine);
                       mapping.put("method", method.getSignature().asString());

                       result.add(mapping);
                       break;
                   }
               }
               //identifying the classes
               for(ClassOrInterfaceDeclaration classNode: classes){
                   int startLine = classNode.getBegin().get().line;
                   int endLine = classNode.getEnd().get().line;

                   if (changedLine >= startLine && changedLine <= endLine) {
                       Map<String, Object> classMapping = new LinkedHashMap<>();
                       classMapping.put("file", file.get("file").asText());
                       classMapping.put("version", file.get("version").asText());
                       classMapping.put("line", changedLine);
                       classMapping.put("class", classNode.getNameAsString());

                       classMappings.add(classMapping);
                       break;
                   }
               }
            }
        }
        Map<String, Object> output = new LinkedHashMap<>();

        output.put("mappings", result);
        output.put("cleaned_files", cleanedFiles);
        output.put("class_mappings", classMappings);
        System.out.println(mapper.writeValueAsString(output));
    }
}
