package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class StudyRecordVO implements Serializable {

    private Long refId;
    private String recordType;
    private String title;
    private String brief;
    private LocalDateTime createTime;
}
