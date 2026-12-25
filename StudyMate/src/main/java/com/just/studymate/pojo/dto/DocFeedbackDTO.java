package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class DocFeedbackDTO implements Serializable {
    private Long docId;
    private String category;
    private String content;
    private Integer pageNo;
}
