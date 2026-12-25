package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class ChatSendVO implements Serializable {

    private Long sessionId;
    private Long messageId;
    private String answer;
    private List<SourceVO> sources;
    private List<String> knowledgePoints;
    private String model;
    private Double confidence;
    private String confidenceLabel;
    private Boolean refused;
    private Double citationCoverage;
    private Map<String, Object> queryAnalysis;
    private LocalDateTime createTime;
}
