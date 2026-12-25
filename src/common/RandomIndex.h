#pragma once

#include <cstddef>
#include <cstdint>
#include <random>
#include <stdexcept>

namespace tw {

// 不同标准库的整数分布可能把同一种子映射到不同索引。
// 统一取乘积高位，并拒绝低位落在偏差区间的样本，便于跨编译器复现地图和出生点。
inline std::size_t PickIndex(std::mt19937& rng, std::size_t count)
{
    if (count == 0 || count > UINT32_MAX)
        throw std::invalid_argument("Empty or oversized random selection");
    const auto bound = static_cast<std::uint32_t>(count);
    const auto threshold = (0u - bound) % bound;
    for (;;)
    {
        const std::uint64_t product = static_cast<std::uint64_t>(rng()) * bound;
        if (static_cast<std::uint32_t>(product) >= threshold)
            return static_cast<std::size_t>(product >> 32);
    }
}

} // 命名空间 tw
