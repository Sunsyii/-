package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class ChatMessageVO implements Serializable {

    private Long messageId;
    private String role;
    private String content;
    private List<SourceVO> sources;
    private List<String> knowledgePoints;
    private String model;
    private Double confidence;
    private Boolean refused;
    private Map<String, Object> queryAnalysis;
    private FeedbackVO feedback;
    private LocalDateTime createTime;
}
