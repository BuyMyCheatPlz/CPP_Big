#pragma once

// 通用模板供地图、对局与测试共用。向量的分量类型由调用者指定。

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

namespace tw {

template <typename T>
inline T ClampValue(T value, T low, T high)
{
    return value < low ? low : (value > high ? high : value);
}

template <typename T>
inline T LerpValue(const T& a, const T& b, float t)
{
    return a + (b - a) * t;
}

template <typename T>
struct Vec2T
{
    T x{};
    T y{};

    Vec2T() = default;
    Vec2T(T px, T py) : x(px), y(py) {}

    Vec2T operator+(const Vec2T& other) const { return Vec2T(x + other.x, y + other.y); }
    Vec2T operator-(const Vec2T& other) const { return Vec2T(x - other.x, y - other.y); }
    Vec2T operator*(T scalar) const { return Vec2T(x * scalar, y * scalar); }
    Vec2T operator/(T scalar) const { return Vec2T(x / scalar, y / scalar); }
    Vec2T& operator+=(const Vec2T& other) { x += other.x; y += other.y; return *this; }
    Vec2T& operator-=(const Vec2T& other) { x -= other.x; y -= other.y; return *this; }
    Vec2T& operator*=(T scalar) { x *= scalar; y *= scalar; return *this; }
    bool operator==(const Vec2T& other) const { return x == other.x && y == other.y; }
    bool operator!=(const Vec2T& other) const { return !(*this == other); }

    double Length() const
    {
        return std::sqrt(static_cast<double>(x) * x + static_cast<double>(y) * y);
    }

    Vec2T Normalized() const
    {
        const double length = Length();
        if (length < 1e-9)
            return Vec2T();
        return Vec2T(static_cast<T>(x / length), static_cast<T>(y / length));
    }
};

template <typename T>
inline double Distance(const Vec2T<T>& a, const Vec2T<T>& b)
{
    return (a - b).Length();
}

using Vec2f = Vec2T<float>;
using Vec2i = Vec2T<int>;

// 二维矩阵按行连续存储。墙格、广度优先搜索距离表和测试使用相同的列行索引顺序。
template <typename T>
class Matrix2D
{
public:
    Matrix2D() = default;

    Matrix2D(int width, int height, const T& fillValue = T())
        : width_(width), height_(height), data_(static_cast<std::size_t>(width) * height, fillValue)
    {
    }

    void Reset(int width, int height, const T& fillValue = T())
    {
        width_ = width;
        height_ = height;
        data_.assign(static_cast<std::size_t>(width) * height, fillValue);
    }

    int Width() const { return width_; }
    int Height() const { return height_; }

    bool InBounds(int x, int y) const
    {
        return x >= 0 && y >= 0 && x < width_ && y < height_;
    }

    T& At(int x, int y) { return data_[static_cast<std::size_t>(y) * width_ + x]; }
    const T& At(int x, int y) const { return data_[static_cast<std::size_t>(y) * width_ + x]; }

    T& operator()(int x, int y) { return At(x, y); }
    const T& operator()(int x, int y) const { return At(x, y); }

    T* Data() { return data_.data(); }
    const T* Data() const { return data_.data(); }

private:
    int width_ = 0;
    int height_ = 0;
    std::vector<T> data_;
};

} // 命名空间 tw
