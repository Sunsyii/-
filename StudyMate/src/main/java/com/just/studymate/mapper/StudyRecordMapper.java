package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.StudyRecord;
import com.just.studymate.pojo.vo.StudyRecordVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface StudyRecordMapper {

    void insert(StudyRecord record);

    List<StudyRecordVO> selectPage(@Param("userId") Long userId, @Param("recordType") String recordType);
}
