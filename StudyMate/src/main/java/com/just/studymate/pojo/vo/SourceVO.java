package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;

@Data
public class SourceVO implements Serializable {

    private Long docId;
    private String docName;
    private Integer page;
    private String snippet;
    private Integer chunkIndex;
    private String evidenceLevel;
    private Double score;
    private Double bm25;
    private Double vector;
    private Double rrf;
    private Double rerank;
    private String heading;
    private String content;
    private String version;
}
