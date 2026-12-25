package com.just.studymate.pojo.entity;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class Doc implements Serializable {

    private Long id;
    private Long userId;
    private Integer isShared;         // 0 个人资料 / 1 默认共享资料库
    private String fileName;
    private String course;            // 课程
    private String chapter;           // 章节
    private String version;           // 资料版本
    private Long fileSize;
    private String fileType;
    private String storagePath;
    private String status;            // PARSING / READY / FAILED
    private String failReason;
    private String summary;
    private String knowledgePoints;   // JSON
    private Integer chunkCount;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
