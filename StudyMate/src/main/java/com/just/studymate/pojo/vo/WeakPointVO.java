package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;

@Data
public class WeakPointVO implements Serializable {

    private String name;
    private Long totalCount;
    private Long masteredCount;
    private Double masteryRate;
}
