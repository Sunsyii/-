package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;

@Data
public class EvalSampleVO implements Serializable {
    private Long id;
    private String question;
    private Long expectedDocId;
    private List<String> expectedKeywords;
    private String expectedAnswer;
    private Boolean answerable;
    private String category;
    private LocalDateTime createTime;
}
