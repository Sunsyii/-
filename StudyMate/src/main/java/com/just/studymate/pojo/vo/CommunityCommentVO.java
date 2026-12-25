package com.just.studymate.pojo.vo;

import com.fasterxml.jackson.annotation.JsonInclude;
import lombok.Data;

import java.io.Serializable;
import java.time.LocalDateTime;

@Data
@JsonInclude(JsonInclude.Include.NON_NULL)
public class CommunityCommentVO implements Serializable {

    private Long commentId;
    private Long postId;
    private Long userId;
    private String authorName;
    private String authorAvatar;
    private String commentType;    // user / ai
    private String content;
    private String aiModel;
    private Integer likeCount;
    private Boolean liked;
    private LocalDateTime createTime;
}
