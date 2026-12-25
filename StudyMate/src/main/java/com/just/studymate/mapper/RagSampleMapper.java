package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.RagSample;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

public interface RagSampleMapper {

    @Insert("insert into rag_sample(user_id, name, query, doc_ids, config, create_time) " +
            "values(#{userId}, #{name}, #{query}, #{docIds}, #{config}, #{createTime})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    void insert(RagSample sample);

    @Select("select * from rag_sample where user_id=#{userId} order by create_time desc")
    List<RagSample> listByUser(@Param("userId") Long userId);

    @Delete("delete from rag_sample where id=#{id} and user_id=#{userId}")
    void delete(@Param("id") Long id, @Param("userId") Long userId);
}
