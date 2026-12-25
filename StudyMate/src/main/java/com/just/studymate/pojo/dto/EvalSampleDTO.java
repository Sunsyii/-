package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class EvalSampleDTO implements Serializable {
    private String question;
    private Long expectedDocId;
    private List<String> expectedKeywords;
    private String expectedAnswer;
    private Boolean answerable;
    private String category;
}
