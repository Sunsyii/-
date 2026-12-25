package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class ExerciseDTO implements Serializable {

    private String knowledgePoint;   // 1~50 字
    private List<Long> docIds;       // 可选：基于所选课程资料出题
    private Integer count;           // 1~10，默认 5
    private String difficulty;       // easy / medium / hard，默认 medium
    private String questionType;     // choice / short_answer / mixed，默认 mixed
}
