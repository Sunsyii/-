package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class KnowledgePoint implements Serializable {

    private Long id;
    private Long userId;
    private String name;
    private LocalDateTime createTime;
}
