package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.GenerateRecord;
import com.just.studymate.pojo.vo.GenerateRecordVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface GenerateRecordMapper {

    void insert(GenerateRecord record);

    GenerateRecord getById(Long id);

    List<GenerateRecordVO> selectPage(@Param("userId") Long userId, @Param("type") String type);
}
