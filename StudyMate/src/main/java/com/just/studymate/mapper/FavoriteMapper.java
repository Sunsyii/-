package com.just.studymate.mapper;

import com.just.studymate.pojo.vo.FavoriteVO;
import org.apache.ibatis.annotations.Delete;
import org.apache.ibatis.annotations.Insert;
import org.apache.ibatis.annotations.Param;
import org.apache.ibatis.annotations.Select;

import java.util.List;

public interface FavoriteMapper {

    @Insert("insert ignore into favorite(user_id, doc_id, create_time) values(#{userId}, #{docId}, now())")
    void add(@Param("userId") Long userId, @Param("docId") Long docId);

    @Delete("delete from favorite where user_id=#{userId} and doc_id=#{docId}")
    void remove(@Param("userId") Long userId, @Param("docId") Long docId);

    @Delete("delete from favorite where doc_id=#{docId}")
    void removeByDoc(@Param("docId") Long docId);

    @Select("select f.id, f.doc_id as docId, d.file_name as fileName, d.course, d.chapter, d.version, " +
            "f.create_time as createTime from favorite f join doc d on d.id=f.doc_id " +
            "where f.user_id=#{userId} order by f.create_time desc")
    List<FavoriteVO> listByUser(@Param("userId") Long userId);

    @Select("select count(*) from favorite where user_id=#{userId} and doc_id=#{docId}")
    int exists(@Param("userId") Long userId, @Param("docId") Long docId);
}
