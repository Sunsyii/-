package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class EvalSample implements Serializable {
    private Long id;
    private Long userId;
    private String question;
    private Long expectedDocId;
    private String expectedKeywords;
    private String expectedAnswer;
    private Integer answerable;
    private String category;
    private LocalDateTime createTime;
}
