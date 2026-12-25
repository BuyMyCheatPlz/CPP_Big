#include "Maze.h"
#include "common/RandomIndex.h"

#include <algorithm>
#include <cmath>
#include <limits>
#include <queue>
#include <random>

namespace tw {

namespace {

const Cell kDirections[4] = { {0, -1}, {1, 0}, {0, 1}, {-1, 0} };

struct AStarNode
{
    int f = 0;
    int h = 0;
    Cell cell;
};

struct AStarCompare
{
    bool operator()(const AStarNode& a, const AStarNode& b) const
    {
        if (a.f != b.f)
            return a.f > b.f;
        return a.h > b.h;
    }
};

} // 匿名命名空间

Maze::Maze()
    : wall_(kCols, kRows, static_cast<unsigned char>(1))
{
}

// 把每个 2x2 房间当作一个节点、门洞当作连线，用数组模拟栈记录走过的房间，先打通全图再额外开门形成环路。
void Maze::Generate(unsigned seed)
{
    seed_ = seed;
    std::mt19937 rng(seed);
    wall_.Reset(kCols, kRows, static_cast<unsigned char>(1));

    // 先划分房间，相邻房间之间只留一格厚的墙。开门时贯通整个房间宽度，
    // 使横向、纵向通路都满足最小墙距，避免坦克被单格窄缝卡住。
    constexpr unsigned kExtraDoorPercent = 14u;
    static_assert(kExtraDoorPercent <= 100u);
    constexpr int kChamberSize = 2;
    constexpr int kChamberGap = 1;
    constexpr int kLeftBorder = 2;
    constexpr int kRightBorder = 1;
    constexpr int kTopBorder = 2;
    constexpr int kBottomBorder = 2;
    static_assert(kChamberSize >= kMinWallGap && kChamberGap == 1,
                  "Doors span a chamber and cross one wall cell");
    constexpr int kChambersX =
        (kCols - kLeftBorder - kRightBorder + kChamberGap) / (kChamberSize + kChamberGap);
    constexpr int kChambersY =
        (kRows - kTopBorder - kBottomBorder + kChamberGap) / (kChamberSize + kChamberGap);
    static_assert(kChambersX > 0 && kChambersY > 0, "Map needs at least one chamber");
    static_assert(kLeftBorder + kRightBorder + kChambersX * kChamberSize +
                          (kChambersX - 1) * kChamberGap == kCols,
                  "Chamber layout must fill the board width");
    static_assert(kTopBorder + kBottomBorder + kChambersY * kChamberSize +
                          (kChambersY - 1) * kChamberGap == kRows,
                  "Chamber layout must fill the board height");

    auto chamberX = [](int chamber) { return kLeftBorder + chamber * (kChamberSize + kChamberGap); };
    auto chamberY = [](int chamber) { return kTopBorder + chamber * (kChamberSize + kChamberGap); };

    // 先开放各房间的内部格，房间之间仍由墙隔开。
    for (int chamberRow = 0; chamberRow < kChambersY; ++chamberRow)
    {
        for (int chamberCol = 0; chamberCol < kChambersX; ++chamberCol)
        {
            for (int dy = 0; dy < kChamberSize; ++dy)
            {
                for (int dx = 0; dx < kChamberSize; ++dx)
                    wall_(chamberX(chamberCol) + dx, chamberY(chamberRow) + dy) = 0;
            }
        }
    }

    auto openDoor = [this, chamberX, chamberY](const Cell& from, const Cell& to) {
        if (from.row == to.row)
        {
            const int wallColumn = to.col > from.col ? chamberX(from.col) + kChamberSize
                                                     : chamberX(to.col) + kChamberSize;
            const int top = chamberY(from.row);
            for (int y = top; y < top + kChamberSize; ++y)
                wall_(wallColumn, y) = 0;
        }
        else
        {
            const int wallRow = to.row > from.row ? chamberY(from.row) + kChamberSize
                                                  : chamberY(to.row) + kChamberSize;
            const int left = chamberX(from.col);
            for (int x = left; x < left + kChamberSize; ++x)
                wall_(x, wallRow) = 0;
        }
    };

    // 从随机房间开始深度优先搜索。每次只打通一扇通往未访问房间的门。
    const Cell startChamber{
        static_cast<int>(rng() % static_cast<unsigned>(kChambersX)),
        static_cast<int>(rng() % static_cast<unsigned>(kChambersY))
    };
    Matrix2D<unsigned char> visited(kChambersX, kChambersY, 0);
    std::vector<Cell> stack;
    visited(startChamber.col, startChamber.row) = 1;
    stack.push_back(startChamber);

    while (!stack.empty())
    {
        const Cell current = stack.back();
        std::vector<Cell> neighbors;
        for (const Cell& direction : kDirections)
        {
            const Cell next{ current.col + direction.col, current.row + direction.row };
            if (next.col >= 0 && next.col < kChambersX && next.row >= 0 && next.row < kChambersY &&
                !visited(next.col, next.row))
            {
                neighbors.push_back(next);
            }
        }

        if (neighbors.empty())
        {
            stack.pop_back();
            continue;
        }

        const Cell next = neighbors[PickIndex(rng, neighbors.size())];
        openDoor(current, next);
        visited(next.col, next.row) = 1;
        stack.push_back(next);
    }

    // 连通性已经由生成树保证。额外开门形成环路，给追击与绕行提供更多路线。
    for (int chamberRow = 0; chamberRow < kChambersY; ++chamberRow)
    {
        for (int chamberCol = 0; chamberCol < kChambersX; ++chamberCol)
        {
            const Cell current{ chamberCol, chamberRow };
            if (chamberCol + 1 < kChambersX && (rng() % 100u) < kExtraDoorPercent)
                openDoor(current, Cell{ chamberCol + 1, chamberRow });
            if (chamberRow + 1 < kChambersY && (rng() % 100u) < kExtraDoorPercent)
                openDoor(current, Cell{ chamberCol, chamberRow + 1 });
        }
    }
}

bool Maze::HasWallGapAtLeast(int minimumGap) const
{
    if (minimumGap <= 0)
        return true;

    // 逐行统计两堵墙之间连续开放的格数。只有两端都有墙的区间才计入墙距。
    for (int y = 0; y < kRows; ++y)
    {
        int x = 0;
        while (x < kCols)
        {
            if (wall_(x, y) != 0)
            {
                ++x;
                continue;
            }
            const int start = x;
            while (x < kCols && wall_(x, y) == 0)
                ++x;
            const int end = x - 1;
            if (start > 0 && end < kCols - 1 && wall_(start - 1, y) != 0 && wall_(end + 1, y) != 0 &&
                end - start + 1 < minimumGap)
            {
                return false;
            }
        }
    }

    // 同样逐列检查，避免漏掉纵向窄缝。
    for (int x = 0; x < kCols; ++x)
    {
        int y = 0;
        while (y < kRows)
        {
            if (wall_(x, y) != 0)
            {
                ++y;
                continue;
            }
            const int start = y;
            while (y < kRows && wall_(x, y) == 0)
                ++y;
            const int end = y - 1;
            if (start > 0 && end < kRows - 1 && wall_(x, start - 1) != 0 && wall_(x, end + 1) != 0 &&
                end - start + 1 < minimumGap)
            {
                return false;
            }
        }
    }

    return true;
}

Maze Maze::FromAscii(const std::vector<std::string>& rows)
{
    Maze maze;
    maze.seed_ = 0;
    for (int y = 0; y < kRows; ++y)
    {
        for (int x = 0; x < kCols; ++x)
        {
            if (y < static_cast<int>(rows.size()) && x < static_cast<int>(rows[y].size()))
                maze.wall_(x, y) = rows[y][x] == '#' ? 1 : 0;
            else
                maze.wall_(x, y) = 1;
        }
    }
    return maze;
}

void Maze::SetWall(int col, int row, bool wall)
{
    if (InBounds(col, row))
        wall_(col, row) = wall ? 1 : 0;
}

bool Maze::InBounds(int col, int row) const
{
    return wall_.InBounds(col, row);
}

bool Maze::IsWall(int col, int row) const
{
    return InBounds(col, row) && wall_(col, row) != 0;
}

bool Maze::IsOpen(int col, int row) const
{
    return InBounds(col, row) && wall_(col, row) == 0;
}

std::vector<Cell> Maze::AllOpenCells() const
{
    std::vector<Cell> result;
    result.reserve(static_cast<std::size_t>(kCols * kRows));
    for (int y = 0; y < kRows; ++y)
    {
        for (int x = 0; x < kCols; ++x)
        {
            if (wall_(x, y) == 0)
                result.push_back(Cell{x, y});
        }
    }
    return result;
}

// 四邻格每步代价相同，广度优先搜索首次到达的步数就是最短距离。不可达格保持 −1。
Matrix2D<int> Maze::DistanceField(Cell start) const
{
    Matrix2D<int> distance(kCols, kRows, -1);
    if (!IsOpen(start.col, start.row))
        return distance;

    std::queue<Cell> queue;
    distance(start.col, start.row) = 0;
    queue.push(start);

    while (!queue.empty())
    {
        const Cell current = queue.front();
        queue.pop();
        for (const Cell& d : kDirections)
        {
            const Cell next{ current.col + d.col, current.row + d.row };
            if (!IsOpen(next.col, next.row) || distance(next.col, next.row) >= 0)
                continue;
            distance(next.col, next.row) = distance(current.col, current.row) + 1;
            queue.push(next);
        }
    }
    return distance;
}

// A* 按已走步数与曼哈顿距离之和选择节点。四向等代价移动下，启发值不会高估剩余路程。
// 沿前驱回溯后反转，返回的路径包含起点和终点。找不到路径则返回空数组。
std::vector<Cell> Maze::FindPath(Cell start, Cell goal) const
{
    if (!IsOpen(start.col, start.row) || !IsOpen(goal.col, goal.row))
        return {};
    if (start == goal)
        return { start };

    const int width = kCols;
    const int height = kRows;
    const int startIndex = start.row * width + start.col;
    const int goalIndex = goal.row * width + goal.col;

    std::vector<int> g(static_cast<std::size_t>(width * height), std::numeric_limits<int>::max());
    std::vector<int> parent(static_cast<std::size_t>(width * height), -1);
    Matrix2D<unsigned char> closed(width, height, 0);

    std::priority_queue<AStarNode, std::vector<AStarNode>, AStarCompare> open;
    auto heuristic = [goal](const Cell& c) {
        return std::abs(c.col - goal.col) + std::abs(c.row - goal.row);
    };

    g[startIndex] = 0;
    open.push(AStarNode{heuristic(start), heuristic(start), start});

    bool found = false;
    while (!open.empty())
    {
        const AStarNode node = open.top();
        open.pop();
        const Cell current = node.cell;
        if (closed(current.col, current.row))
            continue;
        closed(current.col, current.row) = 1;

        if (current == goal)
        {
            found = true;
            break;
        }

        const int currentIndex = current.row * width + current.col;
        for (const Cell& d : kDirections)
        {
            const Cell next{ current.col + d.col, current.row + d.row };
            if (!IsOpen(next.col, next.row) || closed(next.col, next.row))
                continue;

            const int nextIndex = next.row * width + next.col;
            const int tentative = g[currentIndex] + 1;
            if (tentative >= g[nextIndex])
                continue;

            g[nextIndex] = tentative;
            parent[nextIndex] = currentIndex;
            const int h = heuristic(next);
            open.push(AStarNode{tentative + h, h, next});
        }
    }

    if (!found)
        return {};

    std::vector<Cell> path;
    for (int index = goalIndex; index >= 0; index = parent[index])
    {
        path.push_back(Cell{index % width, index / width});
        if (index == startIndex)
            break;
    }
    if (path.empty() || path.back() != start)
        return {};
    std::reverse(path.begin(), path.end());
    return path;
}

// 炮弹只能沿行或列发射。先检查两端开放且对齐，再扫描中间是否有墙。
bool Maze::HasLineOfSight(Cell a, Cell b) const
{
    if (!IsOpen(a.col, a.row) || !IsOpen(b.col, b.row))
        return false;
    if (a == b)
        return true;
    if (!IsAligned(a, b))
        return false;

    if (a.col == b.col)
    {
        const int from = std::min(a.row, b.row) + 1;
        const int to = std::max(a.row, b.row) - 1;
        for (int row = from; row <= to; ++row)
        {
            if (IsWall(a.col, row))
                return false;
        }
        return true;
    }

    const int from = std::min(a.col, b.col) + 1;
    const int to = std::max(a.col, b.col) - 1;
    for (int col = from; col <= to; ++col)
    {
        if (IsWall(col, a.row))
            return false;
    }
    return true;
}

// 先用圆的外接矩形缩小候选墙格范围，再求圆心到每个实心矩形的最近点。
// 距离不超过半径即视为碰撞，非法坐标和越界也按受阻处理。
bool Maze::CircleHitsWall(const Vec2f& position, float radius) const
{
    if (!std::isfinite(position.x) || !std::isfinite(position.y) ||
        !std::isfinite(radius) || radius < 0.0f)
        return true;

    if (position.x - radius < 0.0f || position.y - radius < 0.0f ||
        position.x + radius > static_cast<float>(kBoardWidth) ||
        position.y + radius > static_cast<float>(kBoardHeight))
    {
        return true;
    }

    const int minX = std::max(0, static_cast<int>(std::floor((position.x - radius) / kCell)));
    const int maxX = std::min(kCols - 1, static_cast<int>(std::floor((position.x + radius) / kCell)));
    const int minY = std::max(0, static_cast<int>(std::floor((position.y - radius) / kCell)));
    const int maxY = std::min(kRows - 1, static_cast<int>(std::floor((position.y + radius) / kCell)));

    const float radiusSq = radius * radius;
    for (int y = minY; y <= maxY; ++y)
    {
        for (int x = minX; x <= maxX; ++x)
        {
            if (wall_(x, y) == 0)
                continue;

            const float left = static_cast<float>(x * kCell);
            const float top = static_cast<float>(y * kCell);
            const float closestX = ClampValue(position.x, left, left + kCell);
            const float closestY = ClampValue(position.y, top, top + kCell);
            const float dx = position.x - closestX;
            const float dy = position.y - closestY;
            if (dx * dx + dy * dy <= radiusSq)
                return true;
        }
    }
    return false;
}

} // 命名空间 tw
