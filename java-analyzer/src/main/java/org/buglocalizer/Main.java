package org.buglocalizer;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.CompilationUnit;
import com.github.javaparser.ast.body.MethodDeclaration;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class Main {
    public static void main(String[] args) throws IOException {
        // https://javadoc.io/static/com.github.javaparser/javaparser-core/3.28.2/com/github/javaparser/StaticJavaParser.html?utm_source=chatgpt.com
        ObjectMapper mapper = new ObjectMapper();

        JsonNode input = mapper.readTree(System.in);
        JsonNode files = input.get("files");

        List<Map<String,Object>> result = new ArrayList<>();

        for (JsonNode file : files){
            String sorceCode = file.get("source").asText();

            CompilationUnit ast = StaticJavaParser.parse(sorceCode);
            List<MethodDeclaration> methods = ast.findAll(MethodDeclaration.class);

            for(JsonNode line: file.get("lines")){
               int changedLine = line.intValue();

               for (MethodDeclaration method : methods){
                   int startLine = method.getBegin().get().line;
                   int endLine = method.getEnd().get().line;

                   if (changedLine >= startLine && changedLine <= endLine){
                       Map<String, Object> mapping = new LinkedHashMap<>();
                       mapping.put("file", file.get("file").asText());
                       mapping.put("version", file.get("version").asText());
                       mapping.put("line", changedLine);
                       mapping.put("method", method.getSignature().asString());

                       result.add(mapping);
                       break;
                   }
               }
            }
        }
        System.out.println(mapper.writeValueAsString(result));
    }
}
