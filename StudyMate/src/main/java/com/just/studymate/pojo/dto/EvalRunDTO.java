package com.just.studymate.pojo.dto;

import lombok.Data;

import java.io.Serializable;
import java.util.List;
import java.util.Map;

@Data
public class EvalRunDTO implements Serializable {
    private List<Long> docIds;
    private List<EvalSampleDTO> samples;
    private List<Map<String, Object>> experiments;
    private Integer topK;
    private String model;
}
