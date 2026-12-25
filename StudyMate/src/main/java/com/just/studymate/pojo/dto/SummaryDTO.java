package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class SummaryDTO implements Serializable {

    private String knowledgePoint;   // 1~50 字
    private List<Long> docIds;       // 可选：基于所选课程资料总结
}
