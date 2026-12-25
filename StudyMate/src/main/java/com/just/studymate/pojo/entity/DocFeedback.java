package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class DocFeedback implements Serializable {

    private Long id;
    private Long docId;
    private Long userId;
    private String category;
    private String content;
    private Integer pageNo;
    private String status;         // OPEN / IN_PROGRESS / RESOLVED / IGNORED
    private String adminNote;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
