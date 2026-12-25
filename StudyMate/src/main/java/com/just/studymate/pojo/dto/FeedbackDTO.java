package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class FeedbackDTO implements Serializable {
    private Long messageId;
    private String rating;       // useful / useless
    private String reason;
    private String correction;
}
