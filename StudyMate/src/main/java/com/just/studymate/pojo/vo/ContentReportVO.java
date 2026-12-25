package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class ContentReportVO implements Serializable {
    private Long id;
    private Long reporterId;
    private String reporterName;
    private String targetType;
    private Long targetId;
    private Long targetPostId;
    private Long targetUserId;
    private String targetAuthorName;
    private String targetTitle;
    private String targetExcerpt;
    private String reason;
    private String detail;
    private String status;
    private String adminNote;
    private String handlerName;
    private LocalDateTime createTime;
    private LocalDateTime handleTime;
    private Boolean targetExists;
}
