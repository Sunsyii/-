package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;

@Data
public class PlanItemVO implements Serializable {

    private Integer step;
    private String title;
    private String detail;
    private Integer estimatedDays;
}
