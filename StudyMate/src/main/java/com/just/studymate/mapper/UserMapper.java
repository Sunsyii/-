package com.just.studymate.mapper;

import com.just.studymate.pojo.entity.User;
import com.just.studymate.pojo.vo.AdminUserVO;
import org.apache.ibatis.annotations.Param;

import java.util.List;

public interface UserMapper {

    User getByUsername(String username);

    User getById(Long id);

    void insert(User user);

    void update(User user);

    void updatePassword(User user);

    List<User> listAll();

    void updateRole(@Param("id") Long id, @Param("role") String role);

    List<AdminUserVO> listAdminUsers();
}
