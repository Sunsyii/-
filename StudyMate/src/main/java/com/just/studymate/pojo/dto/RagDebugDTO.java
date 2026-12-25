package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class RagDebugDTO implements Serializable {
    private List<Long> docIds;
    private String query;
    private Integer topK;
    private Boolean useRewrite;
    private Boolean useRerank;
    private Integer rrfK;
    private Double bm25Weight;
    private Double vectorWeight;
    private Double exactWeight;
    private String chunkStrategy;
    private Integer chunkSize;
    private Integer chunkOverlap;
    private String model;
}
