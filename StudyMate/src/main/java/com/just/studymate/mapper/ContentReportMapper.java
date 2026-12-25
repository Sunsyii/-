package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.ContentReport;
import com.just.studymate.pojo.vo.ContentReportVO;
import org.apache.ibatis.annotations.Param;

import java.time.LocalDateTime;
import java.util.List;

public interface ContentReportMapper {
    void insert(ContentReport report);

    ContentReport getById(Long id);

    int countPendingByReporter(@Param("reporterId") Long reporterId,
                               @Param("targetType") String targetType,
                               @Param("targetId") Long targetId);

    List<ContentReportVO> listReports(@Param("status") String status);

    void markHandled(@Param("id") Long id,
                     @Param("status") String status,
                     @Param("adminNote") String adminNote,
                     @Param("handlerId") Long handlerId,
                     @Param("handleTime") LocalDateTime handleTime);
}
