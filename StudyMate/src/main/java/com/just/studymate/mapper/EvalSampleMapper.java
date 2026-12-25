package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.EvalSample;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Options;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

public interface EvalSampleMapper {

    @Insert("insert into eval_sample(user_id, question, expected_doc_id, expected_keywords, expected_answer, answerable, category, create_time) " +
            "values(#{userId}, #{question}, #{expectedDocId}, #{expectedKeywords}, #{expectedAnswer}, #{answerable}, #{category}, #{createTime})")
    @Options(useGeneratedKeys = true, keyProperty = "id")
    void insert(EvalSample sample);

    @Select("select * from eval_sample where user_id=#{userId} order by id desc")
    List<EvalSample> listByUser(@Param("userId") Long userId);

    @Delete("delete from eval_sample where id=#{id} and user_id=#{userId}")
    void delete(@Param("id") Long id, @Param("userId") Long userId);
}
