package com.just.studymate.controller;

import com.just.studymate.constant.MessageConstant;
import com.just.studymate.exception.BaseException;
import com.just.studymate.pojo.dto.CommunityCommentDTO;
import com.just.studymate.pojo.dto.CommunityPostDTO;
import com.just.studymate.pojo.dto.CommunityVisibilityDTO;
import com.just.studymate.pojo.dto.ContentReportDTO;
import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.vo.CommunityPostVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.result.Result;
import com.just.studymate.service.CommunityService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.io.File;
import java.nio.charset.StandardCharsets;
import java.util.Map;

@RestController
@RequestMapping("/api/community")
public class CommunityController {

    @Autowired
    private CommunityService communityService;

    @GetMapping("/posts")
    public Result<PageResult<CommunityPostVO>> list(@RequestParam(defaultValue = "1") Integer page,
                                                    @RequestParam(defaultValue = "10") Integer pageSize,
                                                    @RequestParam(required = false) String type) {
        return Result.success(communityService.listPosts(page, pageSize, type));
    }

    @PostMapping("/posts")
    public Result<CommunityPostVO> create(@RequestBody CommunityPostDTO dto) {
        return Result.success(communityService.createPost(dto));
    }

    @GetMapping("/posts/{postId}")
    public Result<CommunityPostVO> detail(@PathVariable Long postId) {
        return Result.success(communityService.getPost(postId));
    }

    @DeleteMapping("/posts/{postId}")
    public Result delete(@PathVariable Long postId) {
        communityService.deletePost(postId);
        return Result.success();
    }

    @PostMapping("/posts/{postId}/like")
    public Result<Map<String, Object>> togglePostLike(@PathVariable Long postId) {
        return Result.success(communityService.togglePostLike(postId));
    }

    @PostMapping("/posts/{postId}/comments")
    public Result addComment(@PathVariable Long postId, @RequestBody CommunityCommentDTO dto) {
        communityService.addComment(postId, dto);
        return Result.success();
    }

    @DeleteMapping("/comments/{commentId}")
    public Result deleteComment(@PathVariable Long commentId) {
        communityService.deleteComment(commentId);
        return Result.success();
    }

    @PostMapping("/comments/{commentId}/like")
    public Result<Map<String, Object>> toggleCommentLike(@PathVariable Long commentId) {
        return Result.success(communityService.toggleCommentLike(commentId));
    }

    @PostMapping("/reports")
    public Result report(@RequestBody ContentReportDTO dto) {
        communityService.reportContent(dto);
        return Result.success();
    }

    @PostMapping("/posts/{postId}/ai-answer")
    public Result aiAnswer(@PathVariable Long postId) {
        communityService.aiAnswer(postId);
        return Result.success();
    }

    @PostMapping("/posts/{postId}/share")
    public Result<Map<String, Object>> share(@PathVariable Long postId) {
        return Result.success(communityService.sharePost(postId));
    }

    @PutMapping("/posts/{postId}/visibility")
    public Result setVisibility(@PathVariable Long postId, @RequestBody CommunityVisibilityDTO dto) {
        communityService.setPostVisibility(postId, dto);
        return Result.success();
    }

    @GetMapping("/posts/{postId}/download")
    public ResponseEntity<Resource> download(@PathVariable Long postId) {
        Doc doc = communityService.getDownloadDoc(postId);
        File file = new File(doc.getStoragePath());
        if (!file.exists() || !file.isFile()) {
            throw new BaseException("分享资料文件不存在或已被删除");
        }
        String filename = doc.getFileName() == null || doc.getFileName().isBlank() ? "资料" : doc.getFileName();
        ContentDisposition disposition = ContentDisposition.attachment()
                .filename(filename, StandardCharsets.UTF_8)
                .build();
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .contentLength(file.length())
                .header(HttpHeaders.CONTENT_DISPOSITION, disposition.toString())
                .body(new FileSystemResource(file));
    }
}
