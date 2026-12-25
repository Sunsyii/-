package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;
import java.util.Map;

@Data
public class DocQaData implements Serializable {

    private String answer;
    private List<com.just.studymate.pojo.vo.SourceVO> sources;
    private List<String> knowledgePoints;
    private String model;     // 实际调用所用模型
    private Double confidence;
    private String confidenceLabel;
    private Boolean refused;
    private Double citationCoverage;
    private Map<String, Object> queryAnalysis;
}
