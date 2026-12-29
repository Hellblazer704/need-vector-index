#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <algorithm>
#include <atomic>
#include <exception>
#include <mutex>
#include <optional>
#include <string>
#include <thread>

#include "search.h"

namespace py = pybind11;
using namespace nvi;

namespace {

using F32 = py::array_t<float, py::array::c_style>;
using I64 = py::array_t<int64_t, py::array::c_style>;
using FilterPtr = std::shared_ptr<RowFilter>;

Isa parse_isa(const std::optional<std::string>& name) {
    if (!name) return best_isa();
    for (int i = 0; i < kIsaCount; ++i)
        if (*name == isa_name(Isa(i))) return Isa(i);
    throw std::invalid_argument("unknown instruction set: " + *name);
}

Metric parse_metric(const std::string& m) {
    if (m == "ip") return Metric::ip;
    if (m == "l2") return Metric::l2;
    throw std::invalid_argument("metric must be 'ip' or 'l2'");
}

Repr parse_repr(const std::string& r) {
    if (r == "none") return Repr::none;
    if (r == "f32") return Repr::f32;
    if (r == "i8") return Repr::i8;
    if (r == "bin") return Repr::bin;
    throw std::invalid_argument("representation must be none, f32, i8 or bin");
}

void check_2d(const F32& a) {
    if (a.ndim() != 2) throw std::invalid_argument("expected a 2-D float32 array");
}

// Runs one query per task on `threads` threads. filter_of[i] indexes `filters`; -1 means no filter.
template <class Index>
I64 search(const Index& index, const F32& queries, size_t k, size_t effort,
           const std::vector<FilterPtr>& filters, const std::optional<I64>& filter_of,
           size_t threads) {
    check_2d(queries);
    if (size_t(queries.shape(1)) != index.dim())
        throw std::invalid_argument("query dimension does not match the base vectors");
    if (k == 0) throw std::invalid_argument("k must be at least 1");
    const size_t nq = size_t(queries.shape(0));
    if (filter_of) {
        if (filter_of->ndim() != 1 || size_t(filter_of->shape(0)) != nq)
            throw std::invalid_argument("filter_of needs one entry per query");
        for (size_t i = 0; i < nq; ++i)
            if (filter_of->data()[i] < -1 || filter_of->data()[i] >= int64_t(filters.size()))
                throw std::invalid_argument("filter_of refers to a filter that does not exist");
    }
    for (const auto& f : filters)
        if (!f || f->allowed.size() != index.rows())
            throw std::invalid_argument("filter length does not match the base vectors");
    I64 out({py::ssize_t(nq), py::ssize_t(k)});
    int64_t* dst = out.mutable_data();
    std::fill(dst, dst + nq * k, int64_t(-1));
    const float* q = queries.data();
    const int64_t* which = filter_of ? filter_of->data() : nullptr;
    {
        py::gil_scoped_release release;
        std::atomic<size_t> next{0};
        std::exception_ptr error;
        std::mutex error_lock;
        const auto work = [&] {
            try {
                for (size_t i; (i = next.fetch_add(1)) < nq;) {
                    const RowFilter* f = which && which[i] >= 0 ? filters[size_t(which[i])].get() : nullptr;
                    const auto hits = index.search(q + i * index.dim(), k, effort, f);
                    for (size_t j = 0; j < hits.size(); ++j) dst[i * k + j] = hits[j].second;
                }
            } catch (...) {
                std::lock_guard<std::mutex> g(error_lock);
                if (!error) error = std::current_exception();
                next = nq;
            }
        };
        std::vector<std::thread> pool;
        for (size_t t = 1; t < std::min(threads, nq); ++t) pool.emplace_back(work);
        work();
        for (auto& t : pool) t.join();
        if (error) std::rethrow_exception(error);
    }
    return out;
}

}  // namespace

PYBIND11_MODULE(_native, m) {
    m.doc() = "SIMD exact, int8 and binary scans, and an hnswlib adapter";
    m.def("best_isa", [] { return std::string(isa_name(best_isa())); });
    m.def("supported_isas", [] {
        std::vector<std::string> out;
        for (int i = 0; i < kIsaCount; ++i)
            if (isa_supported(Isa(i))) out.push_back(isa_name(Isa(i)));
        return out;
    });

    // Raw kernels, exposed so tests can compare each instruction set with the scalar code.
    m.def("kernel_f32", [](const std::string& op, const F32& q, const F32& base, const std::string& isa) {
        check_2d(base);
        if (q.ndim() != 1 || q.shape(0) != base.shape(1)) throw std::invalid_argument("shape mismatch");
        const Kernels& k = kernels(parse_isa(isa));
        if (op != "dot" && op != "l2") throw std::invalid_argument("op must be dot or l2");
        py::array_t<float> out(base.shape(0));
        (op == "dot" ? k.dot_f32 : k.l2_f32)(q.data(), base.data(), size_t(base.shape(0)),
                                             size_t(base.shape(1)), out.mutable_data());
        return out;
    });
    m.def("kernel_dot_i8", [](const py::array_t<int8_t, py::array::c_style>& q,
                              const py::array_t<int8_t, py::array::c_style>& base,
                              const std::string& isa) {
        if (q.ndim() != 1 || base.ndim() != 2 || q.shape(0) != base.shape(1))
            throw std::invalid_argument("shape mismatch");
        py::array_t<int32_t> out(base.shape(0));
        kernels(parse_isa(isa)).dot_i8(q.data(), base.data(), size_t(base.shape(0)),
                                       size_t(base.shape(1)), out.mutable_data());
        return out;
    });
    m.def("kernel_hamming", [](const py::array_t<uint64_t, py::array::c_style>& q,
                               const py::array_t<uint64_t, py::array::c_style>& base,
                               const std::string& isa) {
        if (q.ndim() != 1 || base.ndim() != 2 || q.shape(0) != base.shape(1))
            throw std::invalid_argument("shape mismatch");
        py::array_t<uint32_t> out(base.shape(0));
        kernels(parse_isa(isa)).hamming(q.data(), base.data(), size_t(base.shape(0)),
                                        size_t(base.shape(1)), out.mutable_data());
        return out;
    });

    m.def("random_read_ns", &random_read_ns, py::arg("rows"), py::arg("row_bytes"), py::arg("dim"),
          py::arg("visits"), py::arg("seed") = 0, py::call_guard<py::gil_scoped_release>());

    py::class_<RowFilter, FilterPtr>(m, "RowFilter")
        .def(py::init([](const py::array_t<bool, py::array::c_style>& mask) {
            if (mask.ndim() != 1) throw std::invalid_argument("mask must be 1-D");
            return std::make_shared<RowFilter>(reinterpret_cast<const uint8_t*>(mask.data()),
                                               size_t(mask.shape(0)));
        }))
        .def_property_readonly("count", [](const RowFilter& f) { return f.ids.size(); });

    py::class_<ScanIndex>(m, "ScanIndex")
        .def(py::init([](const F32& base, const std::string& metric, const std::string& scan,
                         const std::string& rerank, const std::optional<std::string>& isa) {
                 check_2d(base);
                 const Isa level = parse_isa(isa);
                 const float* p = base.data();
                 const size_t n = size_t(base.shape(0)), d = size_t(base.shape(1));
                 py::gil_scoped_release release;
                 return std::make_unique<ScanIndex>(p, n, d, parse_metric(metric), parse_repr(scan),
                                                    parse_repr(rerank), level);
             }),
             py::arg("base").noconvert(), py::arg("metric"), py::arg("scan"),
             py::arg("rerank") = "none", py::arg("isa") = py::none(), py::keep_alive<1, 2>())
        .def("search", &search<ScanIndex>, py::arg("queries"), py::arg("k"), py::arg("effort") = 1,
             py::arg("filters") = std::vector<FilterPtr>{}, py::arg("filter_of") = py::none(),
             py::arg("threads") = 1)
        .def_property_readonly("memory_bytes", &ScanIndex::memory_bytes);

    py::class_<HnswIndex>(m, "HnswIndex")
        .def(py::init([](const F32& base, const std::string& metric, size_t M, size_t efc,
                         size_t threads, uint64_t seed, const std::optional<std::string>& isa) {
                 check_2d(base);
                 const Isa level = parse_isa(isa);
                 const float* p = base.data();
                 const size_t n = size_t(base.shape(0)), d = size_t(base.shape(1));
                 py::gil_scoped_release release;
                 return std::make_unique<HnswIndex>(p, n, d, parse_metric(metric), M, efc, threads,
                                                    seed, level);
             }),
             py::arg("base").noconvert(), py::arg("metric"), py::arg("M") = 16,
             py::arg("ef_construction") = 200, py::arg("threads") = 1, py::arg("seed") = 100,
             py::arg("isa") = py::none())
        .def("search", &search<HnswIndex>, py::arg("queries"), py::arg("k"), py::arg("effort") = 64,
             py::arg("filters") = std::vector<FilterPtr>{}, py::arg("filter_of") = py::none(),
             py::arg("threads") = 1)
        .def("count_distances",
             [](const HnswIndex& index, const F32& query, size_t k, size_t effort, FilterPtr filter) {
                 if (query.ndim() != 1 || size_t(query.shape(0)) != index.dim())
                     throw std::invalid_argument("expected one query of the index's dimension");
                 if (filter && filter->allowed.size() != index.rows())
                     throw std::invalid_argument("filter length does not match the base vectors");
                 return index.count_distances(query.data(), k, effort, filter.get());
             },
             py::arg("query"), py::arg("k"), py::arg("effort"), py::arg("filter") = py::none())
        .def_property_readonly("memory_bytes", &HnswIndex::memory_bytes);
}
