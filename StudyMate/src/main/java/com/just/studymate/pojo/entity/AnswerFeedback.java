package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class AnswerFeedback implements Serializable {
    private Long id;
    private Long messageId;
    private Long userId;
    private String rating;
    private String reason;
    private String correction;
    private String status;
    private String adminNote;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
