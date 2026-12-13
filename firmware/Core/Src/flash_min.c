/*
 * The four flash calls the firmware makes (unlock, lock, program a half word,
 * erase pages), straight on the flash controller's registers instead of
 * ST's HAL flash driver, which is left out of the build (platformio.ini):
 * 212 bytes less. Same names and results as the HAL's, for the callers in
 * flash_midi_settings.c, state_store.c, banner_store.c, record.c and
 * dfu_entry.c. Only what they use: half words, page erase on the one bank of
 * the F103RE. Unlike the HAL there is no 50 s timeout on a busy flash, which
 * only a broken chip would need.
 */
#include "stm32f1xx_hal.h"

#define FLASH_SR_ERRORS (FLASH_SR_PGERR | FLASH_SR_WRPRTERR)

// Waits for the last operation and clears its flags: HAL_ERROR if it failed
static HAL_StatusTypeDef flash_wait(void)
{
	while(FLASH->SR & FLASH_SR_BSY){
	}
	uint32_t sr = FLASH->SR;
	FLASH->SR = FLASH_SR_EOP | FLASH_SR_ERRORS;	// written as 1 to clear
	return (sr & FLASH_SR_ERRORS) ? HAL_ERROR : HAL_OK;
}

HAL_StatusTypeDef HAL_FLASH_Unlock(void)
{
	if(FLASH->CR & FLASH_CR_LOCK){
		FLASH->KEYR = FLASH_KEY1;
		FLASH->KEYR = FLASH_KEY2;
	}
	return (FLASH->CR & FLASH_CR_LOCK) ? HAL_ERROR : HAL_OK;
}

HAL_StatusTypeDef HAL_FLASH_Lock(void)
{
	FLASH->CR |= FLASH_CR_LOCK;
	return HAL_OK;
}

// TypeProgram is always FLASH_TYPEPROGRAM_HALFWORD here
HAL_StatusTypeDef HAL_FLASH_Program(uint32_t TypeProgram, uint32_t Address, uint64_t Data)
{
	(void)TypeProgram;
	HAL_StatusTypeDef status = flash_wait();
	if(status != HAL_OK) return status;
	FLASH->CR |= FLASH_CR_PG;
	*(__IO uint16_t *)Address = (uint16_t)Data;
	status = flash_wait();
	FLASH->CR &= ~FLASH_CR_PG;
	return status;
}

// Pages only (FLASH_TYPEERASE_PAGES), as every caller asks
HAL_StatusTypeDef HAL_FLASHEx_Erase(FLASH_EraseInitTypeDef *pEraseInit, uint32_t *PageError)
{
	HAL_StatusTypeDef status = flash_wait();
	*PageError = 0xFFFFFFFFU;
	uint32_t end = pEraseInit->PageAddress + pEraseInit->NbPages * FLASH_PAGE_SIZE;
	for(uint32_t page = pEraseInit->PageAddress; status == HAL_OK && page < end; page += FLASH_PAGE_SIZE){
		FLASH->CR |= FLASH_CR_PER;
		FLASH->AR = page;
		FLASH->CR |= FLASH_CR_STRT;
		status = flash_wait();
		FLASH->CR &= ~FLASH_CR_PER;
		if(status != HAL_OK) *PageError = page;
	}
	return status;
}
