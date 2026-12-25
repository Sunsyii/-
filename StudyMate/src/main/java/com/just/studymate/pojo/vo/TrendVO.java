package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDate;
import java.util.List;

@Data
public class TrendVO implements Serializable {

    private Integer days;
    private List<TrendItemVO> items;

    @Data
    public static class TrendItemVO implements Serializable {
        private LocalDate date;
        private Long questionCount;
    }
}
