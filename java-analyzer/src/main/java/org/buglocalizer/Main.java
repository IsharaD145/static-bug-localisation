package org.buglocalizer;

import com.github.javaparser.StaticJavaParser;
import com.github.javaparser.ast.CompilationUnit;
import com.github.javaparser.ast.body.MethodDeclaration;

import java.io.IOException;
import java.nio.file.Path;

public class Main {
    public static void main(String[] args) throws IOException {
        String filePathLoc = args[0];
        int changedLine = Integer.parseInt(args[1]);

        // https://javadoc.io/static/com.github.javaparser/javaparser-core/3.28.2/com/github/javaparser/StaticJavaParser.html?utm_source=chatgpt.com
        CompilationUnit ast = StaticJavaParser.parse(Path.of(filePathLoc));

        for (MethodDeclaration method : ast.findAll(MethodDeclaration.class)){

            int startLine = method.getBegin().get().line;
            int endLine = method.getEnd().get().line;

            if(changedLine >= startLine && changedLine <= endLine){
                System.out.println("Changed line: " + changedLine);
                System.out.println("Method: " + method.getNameAsString());
            }
        }
    }
}