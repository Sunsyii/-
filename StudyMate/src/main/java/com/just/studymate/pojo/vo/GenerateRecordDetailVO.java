package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class GenerateRecordDetailVO implements Serializable {

    private Long recordId;
    private String type;
    private String knowledgePoint;
    private Object content;
    private LocalDateTime createTime;
}
