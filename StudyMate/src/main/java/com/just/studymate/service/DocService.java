package com.just.studymate.service;

import com.just.studymate.pojo.dto.DocQaDTO;
import com.just.studymate.pojo.dto.DocMetadataDTO;
import com.just.studymate.pojo.vo.ChatSendVO;
import com.just.studymate.pojo.vo.DocVO;
import com.just.studymate.result.PageResult;
import org.springframework.web.multipart.MultipartFile;

import java.util.Map;

public interface DocService {

    DocVO upload(MultipartFile file, String course, String chapter, String version, String scope);

    PageResult<DocVO> listDocs(Integer page, Integer pageSize, String scope);

    DocVO getDoc(Long docId);

    void deleteDoc(Long docId);

    ChatSendVO qaDoc(DocQaDTO docQaDTO);

    DocVO updateMetadata(Long docId, DocMetadataDTO dto);

    void retryParse(Long docId);

    Map<String, Object> reindex(Long docId);

    Map<String, Object> previewChunks(Long docId, Map<String, Object> options);
}
