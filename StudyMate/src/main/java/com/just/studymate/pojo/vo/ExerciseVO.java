package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class ExerciseVO implements Serializable {

    private Integer no;
    private String type;          // choice / short_answer
    private String question;
    private List<String> options;
    private String answer;
    private String explanation;
}
