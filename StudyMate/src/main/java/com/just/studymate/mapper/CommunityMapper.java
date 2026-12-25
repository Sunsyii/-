package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.CommunityComment;
import com.just.studymate.pojo.entity.CommunityPost;
import com.just.studymate.pojo.vo.CommunityCommentVO;
import com.just.studymate.pojo.vo.CommunityPostVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface CommunityMapper {

    List<CommunityPostVO> selectPosts(@Param("postType") String postType, @Param("userId") Long userId,
                                      @Param("includePrivate") boolean includePrivate);

    CommunityPostVO selectPostById(@Param("postId") Long postId, @Param("userId") Long userId);

    List<CommunityCommentVO> selectComments(@Param("postId") Long postId, @Param("userId") Long userId);

    CommunityPost getPostEntity(Long postId);

    CommunityComment getCommentEntity(Long commentId);

    void insertPost(CommunityPost post);

    void insertComment(CommunityComment comment);

    void deletePostById(Long postId);

    void deleteCommentsByPost(Long postId);

    void deletePostLikesByPost(Long postId);

    void deleteCommentLikesByPost(Long postId);

    void deleteCommentLikesByComment(Long commentId);

    void deleteCommentById(Long commentId);

    int countResourcePostByDoc(@Param("userId") Long userId, @Param("docId") Long docId);

    List<Long> selectPostIdsByDoc(Long docId);

    int countAiComment(Long postId);

    int existsPostLike(@Param("postId") Long postId, @Param("userId") Long userId);

    int existsCommentLike(@Param("commentId") Long commentId, @Param("userId") Long userId);

    void insertPostLike(@Param("postId") Long postId, @Param("userId") Long userId);

    void deletePostLike(@Param("postId") Long postId, @Param("userId") Long userId);

    void insertCommentLike(@Param("commentId") Long commentId, @Param("userId") Long userId);

    void deleteCommentLike(@Param("commentId") Long commentId, @Param("userId") Long userId);

    void incrementPostLike(Long postId);

    void decrementPostLike(Long postId);

    void incrementPostComment(Long postId);

    void decrementPostComment(Long postId);

    void incrementPostShare(Long postId);

    void incrementPostDownload(Long postId);

    void updatePostVisibility(@Param("postId") Long postId, @Param("visibility") String visibility);

    void incrementCommentLike(Long commentId);

    void decrementCommentLike(Long commentId);
}
