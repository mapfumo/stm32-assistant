#![no_std]

#[cfg(feature = "f446-embassy")]
pub use embassy_stm32 as f446_embassy;
#[cfg(feature = "f446-hal")]
pub use stm32f4xx_hal as f446_hal;
#[cfg(feature = "f446-hal")]
pub use stm32f4 as f446_pac;
#[cfg(feature = "wl55-embassy")]
pub use embassy_stm32 as wl55_embassy;
#[cfg(feature = "wl55-hal")]
pub use stm32wlxx_hal as wl55_hal;
#[cfg(feature = "wl55-hal")]
pub use stm32wl as wl55_pac;
