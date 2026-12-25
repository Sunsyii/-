package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class ExerciseFeedback implements Serializable {

    private Long id;
    private Long recordId;
    private Long userId;
    private Integer no;
    private Boolean isMastered;
    private LocalDateTime createTime;
}
