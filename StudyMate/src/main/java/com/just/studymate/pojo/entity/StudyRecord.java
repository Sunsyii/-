package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class StudyRecord implements Serializable {

    private Long id;
    private Long userId;
    private String recordType;   // question / doc_qa / exercise / summary / advice
    private Long refId;
    private String title;
    private String brief;
    private LocalDateTime createTime;
}
