#pragma once

#include <string>
#include <vector>

#include "common/GameTypes.h"
#include "common/TemplateUtils.h"

namespace tw {

// 房间之间先用深度优先搜索打通全宽门洞，再补充环路。
class Maze
{
public:
    Maze();

    void Generate(unsigned seed);
    unsigned Seed() const { return seed_; }

    static Maze FromAscii(const std::vector<std::string>& rows);

    void SetWall(int col, int row, bool wall);
    bool InBounds(int col, int row) const;
    bool IsWall(int col, int row) const;
    bool IsOpen(int col, int row) const;

    std::vector<Cell> AllOpenCells() const;
    Matrix2D<int> DistanceField(Cell start) const;
    std::vector<Cell> FindPath(Cell start, Cell goal) const;
    bool HasLineOfSight(Cell a, Cell b) const;

    // 检查横、纵两个方向的墙间距，单位为格。最小值为 2 时不允许单格缝隙。
    bool HasWallGapAtLeast(int minimumGap) const;

    // 圆心使用棋盘局部像素坐标。越出棋盘或碰到实心墙格时都按碰撞处理。
    bool CircleHitsWall(const Vec2f& position, float radius) const;

private:
    Matrix2D<unsigned char> wall_;
    unsigned seed_ = 0;
};

} // 命名空间 tw
