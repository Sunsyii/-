package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class ContentReportDTO implements Serializable {
    private String targetType;
    private Long targetId;
    private String reason;
    private String detail;
}
