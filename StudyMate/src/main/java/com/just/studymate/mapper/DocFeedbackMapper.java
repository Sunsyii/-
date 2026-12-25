package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.DocFeedback;
import com.just.studymate.pojo.vo.DocFeedbackVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface DocFeedbackMapper {

    void insert(DocFeedback feedback);

    DocFeedback getById(Long id);

    List<DocFeedbackVO> listAll();

    void updateStatus(@Param("id") Long id, @Param("status") String status, @Param("adminNote") String adminNote);
}
