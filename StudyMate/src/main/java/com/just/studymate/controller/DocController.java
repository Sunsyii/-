package com.just.studymate.controller;

import com.just.studymate.pojo.dto.DocQaDTO;
import com.just.studymate.pojo.dto.DocMetadataDTO;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.DocVO;
import com.just.studymate.result.PageResult;
import com.just.studymate.result.Result;
import com.just.studymate.service.DocService;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RequestPart;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

@RestController
@RequestMapping("/api/docs")
@Slf4j
public class DocController {

    @Autowired
    private DocService docService;

    @PostMapping("/upload")
    public Result<DocVO> upload(@RequestPart("file") MultipartFile file,
                                @RequestParam(value = "course", required = false) String course,
                                @RequestParam(value = "chapter", required = false) String chapter,
                                @RequestParam(value = "version", required = false) String version,
                                @RequestParam(value = "scope", defaultValue = "personal") String scope) {
        log.info("上传文档：fileName={}", file.getOriginalFilename());
        return Result.success(docService.upload(file, course, chapter, version, scope));
    }

    @GetMapping
    public Result<PageResult<DocVO>> list(@RequestParam(defaultValue = "1") Integer page,
                                          @RequestParam(defaultValue = "10") Integer pageSize,
                                          @RequestParam(defaultValue = "personal") String scope) {
        return Result.success(docService.listDocs(page, pageSize, scope));
    }

    @GetMapping("/{docId}")
    public Result<DocVO> detail(@PathVariable Long docId) {
        return Result.success(docService.getDoc(docId));
    }

    @DeleteMapping("/{docId}")
    public Result delete(@PathVariable Long docId) {
        log.info("删除文档：docId={}", docId);
        docService.deleteDoc(docId);
        return Result.success();
    }

    @PostMapping("/qa")
    public Result<ChatSendVO> qa(@RequestBody DocQaDTO docQaDTO) {
        log.info("资料问答：{}", docQaDTO);
        return Result.success(docService.qaDoc(docQaDTO));
    }

    @PutMapping("/{docId}/metadata")
    public Result<DocVO> updateMetadata(@PathVariable Long docId, @RequestBody DocMetadataDTO dto) {
        return Result.success(docService.updateMetadata(docId, dto));
    }

    @PostMapping("/{docId}/retry")
    public Result retry(@PathVariable Long docId) {
        docService.retryParse(docId);
        return Result.success();
    }

    @PostMapping("/{docId}/reindex")
    public Result<Map<String, Object>> reindex(@PathVariable Long docId) {
        return Result.success(docService.reindex(docId));
    }

    @PostMapping("/{docId}/chunks/preview")
    public Result<Map<String, Object>> previewChunks(@PathVariable Long docId,
                                                      @RequestBody(required = false) Map<String, Object> options) {
        return Result.success(docService.previewChunks(docId, options));
    }
}
