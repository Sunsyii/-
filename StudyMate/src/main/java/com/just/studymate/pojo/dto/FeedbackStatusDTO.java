package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class FeedbackStatusDTO implements Serializable {
    private String status;
    private String adminNote;
}
