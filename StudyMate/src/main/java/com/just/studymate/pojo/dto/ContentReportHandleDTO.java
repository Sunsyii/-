package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class ContentReportHandleDTO implements Serializable {
    private String action;   // DELETE / IGNORE
    private String adminNote;
}
