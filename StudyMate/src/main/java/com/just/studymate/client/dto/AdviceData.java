package com.just.studymate.client.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class AdviceData implements Serializable {

    private String advice;
    private List<com.just.studymate.pojo.vo.PlanItemVO> plan;
}
