package com.just.studymate.service.impl;

import com.just.studymate.constant.JwtClaimsConstant;
import com.just.studymate.constant.MessageConstant;
import com.just.studymate.context.BaseContext;
import com.just.studymate.exception.BaseException;
import com.just.studymate.exception.ParameterErrorException;
import com.just.studymate.exception.UsernameExistsException;
import com.just.studymate.mapper.UserMapper;
import com.just.studymate.pojo.dto.PasswordEditDTO;
import com.just.studymate.pojo.dto.UserLoginDTO;
import com.just.studymate.pojo.dto.UserProfileUpdateDTO;
import com.just.studymate.pojo.dto.UserRegisterDTO;
import com.just.studymate.pojo.entity.User;
import com.just.studymate.pojo.vo.UserProfileVO;
import com.just.studymate.pojo.vo.UserVO;
import com.just.studymate.properties.JwtProperties;
import com.just.studymate.service.UserService;
import com.just.studymate.utils.BcryptUtil;
import com.just.studymate.utils.JwtUtil;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.util.StringUtils;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.LocalDateTime;
import java.util.HashMap;
import java.util.Map;

@Service
@Slf4j
public class UserServiceImpl implements UserService {

    /** 头像最大 2MB */
    private static final long MAX_AVATAR_BYTES = 2L * 1024 * 1024;
    private static final String AVATAR_URL_PREFIX = "/uploads/avatar/";

    @Autowired
    private UserMapper userMapper;
    @Autowired
    private JwtProperties jwtProperties;

    @Value("${studymate.upload-dir:./uploads}")
    private String uploadDir;

    @Override
    public UserVO register(UserRegisterDTO userRegisterDTO) {
        checkRegisterParam(userRegisterDTO);

        if (userMapper.getByUsername(userRegisterDTO.getUsername()) != null) {
            throw new UsernameExistsException(MessageConstant.USERNAME_ALREADY_EXISTS);
        }

        User user = new User();
        user.setUsername(userRegisterDTO.getUsername());
        user.setPassword(BcryptUtil.encodePassword(userRegisterDTO.getPassword()));
        user.setNickname(StringUtils.hasText(userRegisterDTO.getNickname()) ? userRegisterDTO.getNickname() : userRegisterDTO.getUsername());
        user.setEmail(userRegisterDTO.getEmail());
        user.setRole("USER");
        user.setCreateTime(LocalDateTime.now());
        user.setUpdateTime(LocalDateTime.now());
        userMapper.insert(user);
        log.info("新用户注册成功：id={}，username={}", user.getId(), user.getUsername());

        UserVO userVO = new UserVO();
        userVO.setUserId(user.getId());
        userVO.setUsername(user.getUsername());
        userVO.setNickname(user.getNickname());
        userVO.setRole(user.getRole() == null ? "USER" : user.getRole());
        return userVO;
    }

    @Override
    public UserVO login(UserLoginDTO userLoginDTO) {
        if (userLoginDTO == null || !StringUtils.hasText(userLoginDTO.getUsername()) || !StringUtils.hasText(userLoginDTO.getPassword())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        User user = userMapper.getByUsername(userLoginDTO.getUsername());
        if (user == null || !BcryptUtil.matches(userLoginDTO.getPassword(), user.getPassword())) {
            throw new ParameterErrorException(MessageConstant.PASSWORD_ERROR);
        }
        if (user.getBanned() != null && user.getBanned() == 1) {
            throw new BaseException("账号已被封禁，请联系管理员");
        }

        Map<String, Object> claims = new HashMap<>();
        claims.put(JwtClaimsConstant.USER_ID, user.getId());
        String token = JwtUtil.createJWT(jwtProperties.getSecretKey(), jwtProperties.getTtl(), claims);
        log.info("用户登录成功：id={}，username={}", user.getId(), user.getUsername());

        UserVO userVO = new UserVO();
        userVO.setUserId(user.getId());
        userVO.setUsername(user.getUsername());
        userVO.setNickname(user.getNickname());
        userVO.setToken(token);
        userVO.setRole(user.getRole() == null ? "USER" : user.getRole());
        return userVO;
    }

    @Override
    public UserProfileVO getProfile() {
        return toProfileVO(userMapper.getById(BaseContext.getCurrentId()));
    }

    @Override
    public UserProfileVO updateProfile(UserProfileUpdateDTO dto) {
        if (dto == null) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(dto.getNickname()) && dto.getNickname().length() > 20) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(dto.getEmail()) && !dto.getEmail().matches("^\\S+@\\S+\\.\\S+$")) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(dto.getMajor()) && dto.getMajor().length() > 50) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(dto.getGrade()) && dto.getGrade().length() > 20) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(dto.getAvatar()) && dto.getAvatar().length() > 255) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        User user = new User();
        user.setId(BaseContext.getCurrentId());
        user.setNickname(dto.getNickname());
        user.setEmail(dto.getEmail());
        user.setMajor(dto.getMajor());
        user.setGrade(dto.getGrade());
        user.setAvatar(dto.getAvatar());
        user.setUpdateTime(LocalDateTime.now());
        userMapper.update(user);

        return getProfile();
    }

    @Override
    public UserProfileVO uploadAvatar(MultipartFile file) {
        if (file == null || file.isEmpty()) {
            throw new ParameterErrorException("请选择要上传的图片");
        }
        if (file.getSize() > MAX_AVATAR_BYTES) {
            throw new ParameterErrorException("头像图片不能超过 2MB");
        }

        byte[] bytes;
        try {
            bytes = file.getBytes();
        } catch (IOException e) {
            log.error("读取头像文件失败：", e);
            throw new BaseException("头像上传失败，请重试");
        }

        String ext = detectImageExt(bytes);
        if (ext == null) {
            throw new ParameterErrorException("只支持 JPG / PNG / WebP / GIF 图片");
        }

        Long userId = BaseContext.getCurrentId();
        String fileName = "avatar_" + userId + "_" + System.currentTimeMillis() + "." + ext;
        Path dir = Paths.get(uploadDir, "avatar").toAbsolutePath().normalize();
        try {
            Files.createDirectories(dir);
            Files.write(dir.resolve(fileName), bytes);
        } catch (IOException e) {
            log.error("保存头像失败：dir={}", dir, e);
            throw new BaseException("头像保存失败，请检查目录权限");
        }

        User current = userMapper.getById(userId);
        String oldAvatar = current == null ? null : current.getAvatar();

        String url = AVATAR_URL_PREFIX + fileName;
        User update = new User();
        update.setId(userId);
        update.setAvatar(url);
        update.setUpdateTime(LocalDateTime.now());
        userMapper.update(update);

        // 旧头像是用户自己上传的就顺手删掉，避免 uploads 里堆垃圾
        if (StringUtils.hasText(oldAvatar) && oldAvatar.startsWith(AVATAR_URL_PREFIX)) {
            try {
                Files.deleteIfExists(dir.resolve(oldAvatar.substring(AVATAR_URL_PREFIX.length())));
            } catch (IOException e) {
                log.warn("删除旧头像失败：{}", oldAvatar, e);
            }
        }

        log.info("用户 {} 更新头像：{}（{} 字节）", userId, url, bytes.length);
        return getProfile();
    }

    @Override
    public void editPassword(PasswordEditDTO passwordEditDTO) {
        if (passwordEditDTO == null || !StringUtils.hasText(passwordEditDTO.getOldPassword()) || !StringUtils.hasText(passwordEditDTO.getNewPassword())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (!passwordEditDTO.getNewPassword().matches("^.{6,20}$")) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        User user = userMapper.getById(BaseContext.getCurrentId());
        if (!BcryptUtil.matches(passwordEditDTO.getOldPassword(), user.getPassword())) {
            throw new ParameterErrorException(MessageConstant.PASSWORD_ERROR);
        }
        if (BcryptUtil.matches(passwordEditDTO.getNewPassword(), user.getPassword())) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }

        User update = new User();
        update.setId(user.getId());
        update.setPassword(BcryptUtil.encodePassword(passwordEditDTO.getNewPassword()));
        update.setUpdateTime(LocalDateTime.now());
        userMapper.updatePassword(update);
        log.info("用户修改密码成功：id={}", user.getId());
    }

    private UserProfileVO toProfileVO(User user) {
        UserProfileVO vo = new UserProfileVO();
        vo.setUserId(user.getId());
        vo.setUsername(user.getUsername());
        vo.setNickname(user.getNickname());
        vo.setEmail(user.getEmail());
        vo.setMajor(user.getMajor());
        vo.setGrade(user.getGrade());
        vo.setAvatar(user.getAvatar());
        vo.setRole(user.getRole() == null ? "USER" : user.getRole());
        vo.setCreateTime(user.getCreateTime());
        return vo;
    }

    /** 按文件头判定图片类型，避免把改了后缀的文本文件当头像存下来。 */
    private String detectImageExt(byte[] bytes) {
        if (bytes == null || bytes.length < 12) {
            return null;
        }
        if ((bytes[0] & 0xFF) == 0x89 && bytes[1] == 'P' && bytes[2] == 'N' && bytes[3] == 'G') {
            return "png";
        }
        if ((bytes[0] & 0xFF) == 0xFF && (bytes[1] & 0xFF) == 0xD8 && (bytes[2] & 0xFF) == 0xFF) {
            return "jpg";
        }
        if (bytes[0] == 'G' && bytes[1] == 'I' && bytes[2] == 'F') {
            return "gif";
        }
        if (bytes[0] == 'R' && bytes[1] == 'I' && bytes[2] == 'F' && bytes[3] == 'F'
                && bytes[8] == 'W' && bytes[9] == 'E' && bytes[10] == 'B' && bytes[11] == 'P') {
            return "webp";
        }
        return null;
    }

    private void checkRegisterParam(UserRegisterDTO userRegisterDTO) {
        if (userRegisterDTO == null
                || !StringUtils.hasText(userRegisterDTO.getUsername())
                || !userRegisterDTO.getUsername().matches("^\\w{3,20}$")
                || !StringUtils.hasText(userRegisterDTO.getPassword())
                || !userRegisterDTO.getPassword().matches("^.{6,20}$")) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(userRegisterDTO.getNickname()) && userRegisterDTO.getNickname().length() > 20) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
        if (StringUtils.hasText(userRegisterDTO.getEmail()) && !userRegisterDTO.getEmail().matches("^\\S+@\\S+\\.\\S+$")) {
            throw new ParameterErrorException(MessageConstant.PARAM_ERROR);
        }
    }
}
