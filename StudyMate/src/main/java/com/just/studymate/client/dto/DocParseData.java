package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class DocParseData implements Serializable {

    private Long docId;
    private String title;
    private String summary;
    private List<String> knowledgePoints;
    private Integer chunkCount;
}
