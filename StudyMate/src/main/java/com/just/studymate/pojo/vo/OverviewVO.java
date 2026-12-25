package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.List;

@Data
public class OverviewVO implements Serializable {

    private Long totalQuestions;
    private Long totalSessions;
    private Long totalDocs;
    private Long totalExercises;
    private Long activeDays;
    private LocalDate firstUseDate;
}
