package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;

@Data
public class RagSampleVO implements Serializable {
    private Long id;
    private String name;
    private String query;
    private List<Long> docIds;
    private Map<String, Object> config;
    private LocalDateTime createTime;
}
