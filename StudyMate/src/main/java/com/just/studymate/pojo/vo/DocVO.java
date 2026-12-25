package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class DocVO implements Serializable {

    private Long docId;
    private String fileName;
    private String course;
    private String chapter;
    private String version;
    private Long fileSize;
    private String fileType;
    private String status;              // PARSING / READY / FAILED
    private String failReason;
    private String summary;
    private List<String> knowledgePoints;
    private Integer chunkCount;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
    private Boolean favorite;
    private Boolean shared;           // 是否默认共享资料库
    private Boolean editable;         // 当前用户是否可管理（本人个人资料或管理员管理共享库）
}
