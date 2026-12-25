package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.Doc;
import com.just.studymate.pojo.dto.DocMetadataDTO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface DocMapper {

    void insert(Doc doc);

    Doc getById(Long id);

    List<Doc> selectPage(@Param("userId") Long userId, @Param("scope") String scope);

    void updateParseResult(@Param("id") Long id, @Param("status") String status,
                           @Param("failReason") String failReason, @Param("summary") String summary,
                           @Param("knowledgePoints") String knowledgePoints, @Param("chunkCount") Integer chunkCount);

    void deleteById(Long id);

    void updateMetadata(@Param("id") Long id, @Param("course") String course,
                        @Param("chapter") String chapter, @Param("version") String version);

    void resetForRetry(@Param("id") Long id);
}
