package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.ModelSetting;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

@Mapper
public interface ModelSettingMapper {

    ModelSetting getByUserId(@Param("userId") Long userId);

    void upsert(ModelSetting setting);

    void deleteByUserId(@Param("userId") Long userId);
}
