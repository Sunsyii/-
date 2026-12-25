package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AdviceResultVO implements Serializable {

    private Long recordId;
    private String advice;
    private List<PlanItemVO> plan;
}
