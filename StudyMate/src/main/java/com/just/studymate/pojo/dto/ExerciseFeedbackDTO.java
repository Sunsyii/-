package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;

@Data
public class ExerciseFeedbackDTO implements Serializable {

    private Long recordId;
    private Integer no;
    private Boolean isMastered;
}
