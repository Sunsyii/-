package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class ChatMessage implements Serializable {

    private Long id;
    private Long sessionId;
    private String role;              // user / assistant
    private String content;
    private String sources;           // JSON：资料问答来源
    private String knowledgePoints;   // JSON：涉及的知识点
    private String model;             // 生成该回答所用模型（仅 assistant 有值）
    private Double confidence;         // RAG 置信度 0~1
    private Integer refused = 0;        // 1 = 资料不足拒答
    private String queryAnalysis;      // JSON：查询改写/意图/关键词等
    private LocalDateTime createTime;
}
