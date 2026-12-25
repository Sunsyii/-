package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class ExerciseResultVO implements Serializable {

    private Long recordId;
    private List<ExerciseVO> exercises;
}
