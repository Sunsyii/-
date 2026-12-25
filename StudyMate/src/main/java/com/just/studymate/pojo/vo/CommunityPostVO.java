package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;
import java.util.List;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class CommunityPostVO implements Serializable {

    private Long postId;
    private Long userId;
    private String authorName;
    private String authorAvatar;
    private String postType;       // question / resource
    private String title;
    private String content;
    private Long docId;
    private String docName;
    private String fileType;
    private Long fileSize;
    private Integer chunkCount;
    private String docStatus;
    private Integer likeCount;
    private Integer commentCount;
    private Integer shareCount;
    private Integer downloadCount;
    private String visibility;
    private Boolean liked;
    private Boolean aiAnswered;
    private LocalDateTime createTime;
    private LocalDateTime updateTime;
    private List<CommunityCommentVO> comments;
}
