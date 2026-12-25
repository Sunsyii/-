package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class ContentReport implements Serializable {
    private Long id;
    private Long reporterId;
    private String targetType;
    private Long targetId;
    private Long targetPostId;
    private Long targetUserId;
    private String targetTitle;
    private String targetExcerpt;
    private String reason;
    private String detail;
    private String status;
    private String adminNote;
    private Long handlerId;
    private LocalDateTime createTime;
    private LocalDateTime handleTime;
}
