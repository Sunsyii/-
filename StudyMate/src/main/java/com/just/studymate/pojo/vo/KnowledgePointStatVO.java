package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.util.List;

@Data
public class KnowledgePointStatVO implements Serializable {

    private String name;
    private Long count;
    private Double percent;
}
