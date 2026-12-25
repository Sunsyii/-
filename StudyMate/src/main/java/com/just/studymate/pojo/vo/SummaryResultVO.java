package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class SummaryResultVO implements Serializable {

    private Long recordId;
    private String summary;
    private List<String> keyPoints;
}
