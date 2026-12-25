package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class GenerateRecordVO implements Serializable {

    private Long recordId;
    private String type;
    private String title;
    private LocalDateTime createTime;
}
