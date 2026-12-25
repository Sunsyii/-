package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class GenerateRecord implements Serializable {

    private Long id;
    private Long userId;
    private String type;              // exercise / summary / advice
    private String knowledgePoint;
    private Integer itemCount;
    private String content;           // JSON：按 type 区分结构
    private String title;
    private LocalDateTime createTime;
}
