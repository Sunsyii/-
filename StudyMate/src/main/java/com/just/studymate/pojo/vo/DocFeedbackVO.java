package com.just.studymate.pojo.vo;

import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
public class DocFeedbackVO implements Serializable {

    private Long id;
    private Long docId;
    private String docName;
    private String course;
    private String chapter;
    private String version;
    private Long userId;
    private String username;
    private String nickname;
    private String category;
    private String content;
    private Integer pageNo;
    private String status;
    private String adminNote;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
}
